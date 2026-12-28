// The edge of what is let in, out of how light its mask is: input0. Metal stands a little proud of the stone, so the edge that is
// turned to the sun is lit, the one turned from it is dark, and past that the stone lies in shadow. `sun` is where that is, in the picture.
fn high(uv: vec2<f32>) -> f32 { return sample(input0, uv).r; }
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let slope = vec2(high(uv + vec2(0.7 * unit.x, 0.0)) - high(uv - vec2(0.7 * unit.x, 0.0)),
                     high(uv + vec2(0.0, 0.7 * unit.y)) - high(uv - vec2(0.0, 0.7 * unit.y)));
    let turned = -dot(slope, params.sun);
    let thrown = clamp(high(uv + params.sun * 2.6 * unit) - high(uv) - 0.1, 0.0, 1.0);
    let lit = clamp(turned, 0.0, 1.0); let dark = clamp(max(-turned, 0.62 * thrown), 0.0, 0.9) * (1.0 - lit);
    return vec4(params.light.rgb * lit, lit) + vec4(params.dark.rgb * dark, dark);
}
