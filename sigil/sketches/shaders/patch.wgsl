// A flat piece of what the dial is of, far from the dial: stone, or brass where `is_brass` is 1.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    clock = params.hour;
    let units = uv * frame.resolution / frame.pixel_ratio + params.origin;
    let p = units * 0.0016 + vec2(2.03, 1.6);
    if (params.is_brass > 0.5) {
        // It is looked at from near by, and from where the sun shines back out of the upper left of it.
        let at = vec3(p.x, 1.0, p.y); let s = sun();
        let bright = (vec2(0.30, 0.20) * frame.resolution / frame.pixel_ratio + params.origin) * 0.0016 + vec2(2.03, 1.6);
        let eye = vec3(bright.x, 1.0, bright.y) + vec3(-s.x, s.y, -s.z) * 0.30;
        return film(brass(at, vec3(0.0, 1.0, 0.0), normalize(at - eye)));
    }
    return film(stone(vec3(p.x, 0.008, p.y), vec3(0.0, 1.0, 0.0)));
}
