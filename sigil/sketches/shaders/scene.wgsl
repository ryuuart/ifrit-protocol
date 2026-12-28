fn look(uv: vec2<f32>) -> vec3<f32> {
    let q = (uv - 0.5) * frame.resolution / frame.resolution.y * vec2(2.0, -2.0);
    let level = cos(params.rise);
    let back = vec3(sin(params.azimuth) * level, sin(params.rise), -cos(params.azimuth) * level);
    let right = normalize(cross(-back, vec3(0.0, 1.0, 0.0)));
    let turned = right * (q.x + params.shift.x) + cross(right, -back) * (q.y + params.shift.y);
    let eye = vec3(params.aim.x, 0.0, params.aim.y) + back * params.away;
    let way = normalize(turned - back * params.zoom);
    let t = march(eye, way);
    if (t > FAR) { return around(eye, way); }
    let p = eye + way * t;
    let body = map(p).y;
    let n = facing(p, 0.0005 + 0.0004 * t);
    spot = t * 2.0 / (params.zoom * frame.resolution.y) / sqrt(max(dot(n, -way), 0.08));
    if (body == STONE) { return stone(p, n); }
    return brass(p, n, way);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    clock = params.hour;
    var c = vec3(0.0); let looks = i32(params.looks);
    for (var i = 0; i < looks * looks; i++) {
        let aside = (vec2(f32(i % looks), f32(i / looks)) + 0.5) / f32(looks) - 0.5;
        c += min(look(uv + aside / frame.resolution), vec3(12.0));
    }
    return film(c / f32(looks * looks));
}
