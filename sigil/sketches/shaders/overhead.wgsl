// The dial from straight above: no ray is sent, since the place is known.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    clock = params.hour;
    spot = params.across / frame.resolution.x;
    let p = (0.5 - uv) * params.across * vec2(1.0, frame.resolution.y / frame.resolution.x);
    let down = vec3(0.0, -1.0, 0.0);
    let high = march(vec3(p.x, 0.5, p.y), down);
    let at = vec3(p.x, 0.5 - high, p.y); let n = facing(at, 0.0008);
    if (map(at).y == STONE) { return film(stone(at, n)); }
    return film(brass(at, n, down));
}
