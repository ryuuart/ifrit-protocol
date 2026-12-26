// Fair-weather clouds over a deep sky, run many times as fast as they go: rays walk up through a layer of air
// whose damp parts are cloud, and at each step ask how much cloud lies between there and the sun.

fn chance3(at: vec3<f32>) -> f32 {
    var p = fract(at * vec3<f32>(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.x + p.y) * p.z);
}

fn noise3(at: vec3<f32>) -> f32 {
    let i = floor(at);
    let u = smoothstep(vec3<f32>(0.0), vec3<f32>(1.0), fract(at));
    let near = mix(mix(chance3(i), chance3(i + vec3<f32>(1.0, 0.0, 0.0)), u.x),
                   mix(chance3(i + vec3<f32>(0.0, 1.0, 0.0)), chance3(i + vec3<f32>(1.0, 1.0, 0.0)), u.x), u.y);
    let far = mix(mix(chance3(i + vec3<f32>(0.0, 0.0, 1.0)), chance3(i + vec3<f32>(1.0, 0.0, 1.0)), u.x),
                  mix(chance3(i + vec3<f32>(0.0, 1.0, 1.0)), chance3(i + vec3<f32>(1.0, 1.0, 1.0)), u.x), u.y);
    return mix(near, far, u.z);
}

const FLOOR = 1.0;  // where the clouds have their flat undersides, and where the tallest of them ends
const CEILING = 2.15;
const SUN = vec3<f32>(-0.62, 0.66, -0.42);

// How thick the cloud is at a place. `fine` is how many of the smaller billows are asked for.
fn cloud(at: vec3<f32>, time: f32, fine: i32) -> f32 {
    let up = (at.y - FLOOR) / (CEILING - FLOOR);
    if up < 0.0 || up > 1.0 { return 0.0; }
    // The wind carries all of it, and the small billows rise through the large ones and are gone.
    let carried = at + vec3<f32>(-0.24 * time, 0.0, -0.10 * time);
    let bank = noise3(carried * vec3<f32>(0.72, 0.0, 0.72) + 11.3);
    var billow = 0.0;
    var strength = 0.5;
    var p = carried * vec3<f32>(2.1, 3.0, 2.1) + vec3<f32>(4.1, -0.16 * time, 2.0);
    for (var octave = 0; octave < fine; octave++) {
        billow += strength * noise3(p);
        p = p * 2.17 + vec3<f32>(3.7, -0.22 * time, 1.9);
        strength *= 0.48;
    }
    // Damp air turns to cloud at one height, so the underside is flat; what goes on rising narrows to a head.
    // It gathers over the high ground at the right and is gone again on the way from there.
    let ridge = 0.24 * smoothstep(-0.8, 1.6, at.x) - 0.46 * smoothstep(4.2, 1.9, at.z);
    let heap = bank * 0.92 + ridge - 0.10 - 0.70 * up * up;
    return clamp((billow + heap - 0.90) * 7.0 * smoothstep(0.0, 0.07, up), 0.0, 1.0);
}

fn view(uv: vec2<f32>, time: f32) -> vec3<f32> {
    let across = (uv.x - 0.5) * params.aspect * 1.05;
    let ray = normalize(vec3<f32>(across, 0.90 - 0.79 * uv.y, 1.0));
    let sun = normalize(SUN);
    let height = clamp(ray.y * 1.35, 0.0, 1.0);
    let sky = mix(params.low.rgb, params.high.rgb, pow(height, 0.62));

    let start = FLOOR / ray.y;
    let end = min(CEILING / ray.y, start + 7.0);
    let stride = (end - start) / 64.0;
    var along = start + stride * chance(uv * 977.0 + fract(time) * 31.0);
    var light = vec3<f32>(0.0);
    var clear = 1.0;
    for (var step = 0; step < 64 && clear > 0.02; step++) {
        let at = ray * along;
        let thick = cloud(at, time, 6);
        if thick > 0.0 {
            var over = 0.0;
            for (var toward = 1; toward <= 4; toward++) {
                over += cloud(at + sun * 0.11 * f32(toward), time, 3) * 0.11;
            }
            let lit = exp(-over * 5.5) * (1.0 - 0.55 * exp(-thick * 5.0));
            let up = clamp((at.y - FLOOR) / (CEILING - FLOOR), 0.0, 1.0);
            let color = params.shade.rgb * (0.52 + 0.85 * up + 0.42 * (1.0 - thick)) + params.sun.rgb * lit * 0.92;
            let hazed = mix(color, sky, 1.0 - exp(-max(0.0, along - 1.6) * 0.20));
            let kept = exp(-thick * stride * 13.0);
            light += clear * (1.0 - kept) * hazed;
            clear *= kept;
        }
        along += stride;
    }
    return light + clear * sky;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    // The last second runs into the second before the first, so the film has no end.
    let time = frame.time;
    var color = view(uv, time);
    let over = smoothstep(params.length - 1.0, params.length, time);
    if over > 0.0 { color = mix(color, view(uv, time - params.length), over); }
    return vec4<f32>(color, 1.0);
}
