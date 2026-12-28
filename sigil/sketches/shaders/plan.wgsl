// The engraver's plan: the same names, and no light at all.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    spot = params.across / frame.resolution.x * 1.4;
    let p = (uv - 0.5) * params.across * vec2(-1.0, -1.0) * vec2(1.0, frame.resolution.y / frame.resolution.x);
    var cut = max(engraved(p), line(eight_sides(p), 0.0012));
    cut = max(cut, line(abs(p.x) - BLADE, 0.0004) * step(abs(p.y - 0.5 * (FOOT - 0.115)), 0.1225));
    let ink = mix(params.paper.rgb, params.red.rgb, cut);
    return vec4(ink, 1.0);
}
