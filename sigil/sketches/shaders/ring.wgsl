// The ring of the hours, unrolled: across it lies the hour, and down it how far out.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    clock = params.hour;
    let place = mix(params.first, params.last, uv.x);
    let out = mix(0.206, 0.176, uv.y);
    spot = 0.6 / frame.resolution.x;
    let q = on_ring(place, out);
    let lit = shadow(vec3(q.x, THICK + 0.0001, FOOT - q.y)) * step(0.0, sun().y);
    let cut = hour_lines(q, hour_at(q), out);
    return vec4(mix(mix(params.dark.rgb, params.pale.rgb, lit), params.ink.rgb, cut), 1.0);
}
