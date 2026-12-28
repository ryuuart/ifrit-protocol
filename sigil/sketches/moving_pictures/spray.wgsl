// Drops thrown up from water and lit from behind, on black. Each goes up and comes down by gravity, and is as long on the film as it went while the
// shutter was open. All of them come round in the length of the film.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = vec2((uv.x - 0.5) * params.aspect, 1.0 - uv.y);
    var light = vec3(0.0);
    for (var index = 0; index < 640; index++) {
        let one = f32(index);
        let a = chance(vec2(one, 1.7));
        let b = chance(vec2(one, 9.3));
        let c = chance(vec2(one, 23.1));
        let d = chance(vec2(one, 41.9));
        // Three splashes one after another, each letting go of its drops within a tenth of a second.
        let burst = floor(d * 3.0);
        let begun = burst / 3.0 * params.length + 0.10 * b;
        let age = (params.time - begun + 2.0 * params.length) % params.length;
        let middle = (burst - 1.0) * 0.34;
        let aside = (a - 0.5) * (0.35 + 0.9 * c);
        let speed = vec2(aside, 0.66 + 1.12 * c * (1.0 - 0.7 * abs(a - 0.5)));
        let start = vec2(middle + 0.10 * (b - 0.5), -0.02);
        let from_ = start + speed * age - vec2(0.0, 0.5 * params.gravity) * age * age;
        let sooner = age + params.shutter;
        let to_ = start + speed * sooner - vec2(0.0, 0.5 * params.gravity) * sooner * sooner;
        let along = to_ - from_;
        let near = from_ + along * clamp(dot(at - from_, along) / max(dot(along, along), 1e-9), 0.0, 1.0);
        let size = 0.0020 + 0.0100 * pow(chance(vec2(one, 77.7)), 5.0);
        let away = distance(at, near) / size;
        // Each is a bead with the light behind it: brightest through its middle, and with a glow round it.
        let body = smoothstep(1.2, 0.5, away) * (0.55 + 0.75 * smoothstep(0.7, 0.0, away));
        let halo = exp(-away * away * 0.06) * 0.16;
        let warm = mix(params.warm.rgb, params.cold.rgb, chance(vec2(one, 5.5)));
        light += warm * (body + halo) * smoothstep(0.0, 0.02, age) * (0.55 + 0.6 * c);
    }
    return vec4(min(light, vec3(1.0)), 1.0);
}
