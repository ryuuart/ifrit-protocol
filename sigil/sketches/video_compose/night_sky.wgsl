// The sky going round its pole over a tree that a lamp was held to, a quarter of an hour of it to a second. Fifteen
// degrees an hour is what the earth turns, so every star here goes round by the same angle in the same time. `input0`
// is the tree.

fn stars(at: vec2<f32>, cells: f32, seed: f32) -> vec3<f32> {
    let p = at * cells;
    let cell = floor(p);
    let spot = vec2<f32>(chance(cell + seed), chance(cell + seed + 17.0)) * 0.7 + 0.15;
    // Faint stars are many and bright ones few.
    let bright = pow(chance(cell + seed + 31.0), 11.0);
    let wide = cells / frame.resolution.y * (0.75 + 1.15 * bright);
    let away = distance(p - cell, spot);
    // The nearer to white, the more of its light has filled every colour of the film. The faint keep their blue.
    let color = mix(vec3<f32>(0.20, 0.38, 1.0), vec3<f32>(0.80, 0.90, 1.0), smoothstep(0.10, 0.9, bright));
    return color * exp(-away * away / (wide * wide)) * (0.17 + 1.2 * bright);
}

fn view(uv: vec2<f32>, time: f32) -> vec3<f32> {
    let p = vec2<f32>((uv.x - 0.5) * params.aspect, uv.y - 0.5) - vec2<f32>(-0.62, -0.38);
    let angle = params.turn * time;
    let q = vec2<f32>(cos(angle) * p.x + sin(angle) * p.y, cos(angle) * p.y - sin(angle) * p.x) + 20.0;
    var light = stars(q, 17.0, 3.0) + stars(q + 0.37, 31.0, 5.0) * 0.9 + stars(q + 0.71, 56.0, 7.0) * 0.6;
    // The river of stars too far off to tell apart lies low.
    let river = noise(q * 7.0) * 0.55 + noise(q * 16.0) * 0.30 + noise(q * 37.0) * 0.15;
    return light + vec3<f32>(0.020, 0.036, 0.085) * river * smoothstep(0.2, 0.9, uv.y);
}

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let time = frame.time;
    var color = view(uv, time);
    // The last second runs into the second before the first, so the film has no end.
    let over = smoothstep(params.length - 1.0, params.length, time);
    if over > 0.0 { color = mix(color, view(uv, time - params.length), over); }
    color += mix(params.zenith.rgb, params.low.rgb, uv.y);
    let tree = sample(input0, uv);
    color = tree.rgb + color * (1.0 - tree.a);
    // A lens as wide as this one is, wide open, gives its corners half of what its middle gets.
    let off = length((uv - 0.5) * vec2<f32>(1.6, 1.5));
    return vec4<f32>(color * mix(1.0, 0.50, smoothstep(0.35, 1.05, off)), 1.0);
}
