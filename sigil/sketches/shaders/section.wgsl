// The upright plane that one ray runs in, seen from its side: what the plane cuts, and the style that stands behind the cut or before it.
// `corner` is the upper left of the picture, in metres along the ground from the eye and up from the stone, and `size` is how much it shows.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = params.corner + vec2(uv.x, -uv.y) * params.size;
    let level = normalize(params.way.xz); let aside = vec3(-level.y, 0.0, level.x);
    let p = vec3(params.eye.x + level.x * at.x, at.y, params.eye.z + level.y * at.x);
    let cut = map(p);
    if (cut.x < 0.0) { return select(params.stone_ink, params.brass_ink, cut.y == BRASS); }
    var t = -0.6;
    for (var i = 0; i < 120 && t < 0.6; i++) { let off = style(p + aside * t); if (off < 0.0005) { return params.style_ink; } t += off; }
    return params.paper;
}
