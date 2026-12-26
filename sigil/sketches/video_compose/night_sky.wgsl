// The sky going round its pole over a tree that a lamp was held to, a quarter of an hour of it to a second. Fifteen
// degrees an hour is what the earth turns, so every star here goes round by the same angle in the same time. `input0`
// is the tree.

fn stars(at: vec2<f32>, cells: f32, seed: f32) -> vec3<f32> {
    let p = at * cells;
    let cell = floor(p);
    let spot = vec2<f32>(chance(cell + seed), chance(cell + seed + 17.0)) * 0.7 + 0.15;
    // Faint stars are many and bright ones few.
    let bright = pow(chance(cell + seed + 31.0), 9.0);
    let pixel = cells / frame.resolution.y;
    let wide = pixel * (0.55 + 0.75 * bright);
    let away = distance(p - cell, spot);
    let warmth = chance(cell + seed + 47.0);
    let color = mix(vec3<f32>(0.62, 0.76, 1.0), vec3<f32>(1.0, 0.86, 0.66), warmth * warmth);
    return color * exp(-away * away / (wide * wide)) * (0.09 + 1.6 * bright);
}

fn view(uv: vec2<f32>, time: f32) -> vec3<f32> {
    let p = vec2<f32>((uv.x - 0.5) * params.aspect, uv.y - 0.5) - vec2<f32>(-0.62, -0.38);
    let angle = params.turn * time;
    let q = vec2<f32>(cos(angle) * p.x + sin(angle) * p.y, cos(angle) * p.y - sin(angle) * p.x) + 20.0;
    var light = stars(q, 26.0, 3.0) + stars(q + 0.37, 44.0, 5.0) * 0.8 + stars(q + 0.71, 85.0, 7.0) * 0.42;
    // The river of stars too far off to tell apart, with the dust that lies before it.
    let band = (q.x - 20.0) * 0.45 - (q.y - 20.0) * 0.89 + 0.18;
    let clouds = noise(q * 7.0) * 0.55 + noise(q * 16.0) * 0.30 + noise(q * 37.0) * 0.15;
    let river = exp(-band * band / 0.028) * smoothstep(0.30, 0.75, clouds) * (0.35 + 0.65 * smoothstep(0.02, 0.10, abs(band + 0.10 * (clouds - 0.5))));
    light += vec3<f32>(0.075, 0.072, 0.092) * river;
    return light;
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let time = frame.time;
    var color = view(uv, time);
    // The last second runs into the second before the first, so the film has no end.
    let over = smoothstep(params.length - 1.0, params.length, time);
    if over > 0.0 { color = mix(color, view(uv, time - params.length), over); }
    // Low down the air is thicker, and glows.
    color = color * (1.0 - 0.5 * uv.y * uv.y) + vec3<f32>(0.004, 0.007, 0.016) + vec3<f32>(0.022, 0.016, 0.010) * pow(uv.y, 4.0);
    let tree = sample(input0, uv);
    return vec4<f32>(tree.rgb + color * (1.0 - tree.a), 1.0);
}
