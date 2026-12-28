// A day in one picture: across it the hour goes by, and down it lies the ring of the hours.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    clock = mix(params.first, params.last, uv.x);
    if (params.at >= 0.0) { clock = params.at; }          // or one hour of it alone
    let place = mix(params.first, params.last, uv.y);
    let q = on_ring(place, 0.198);
    let lit = shadow(vec3(q.x, THICK + 0.0001, FOOT - q.y)) * step(0.0, sun().y);
    return vec4(mix(params.dark.rgb, params.pale.rgb, lit), 1.0);
}
