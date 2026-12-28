// A flat piece of what the dial is of, far from the dial: stone, or brass where `is_brass` is 1.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    clock = params.hour;
    let units = uv * frame.resolution / frame.pixel_ratio + params.origin;
    let p = units * 0.0016 + vec2(2.03, 1.6);
    if (params.is_brass > 0.5) { return film(brass(vec3(p.x, 1.0, p.y), vec3(0.0, 1.0, 0.0), normalize(vec3(0.35, -0.75, 0.55)))); }
    return film(stone(vec3(p.x, 0.008, p.y), vec3(0.0, 1.0, 0.0)));
}
