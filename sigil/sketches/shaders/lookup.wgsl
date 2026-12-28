// A number out of a chart, and the colour that stands at its place in a table.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cells = vec2(24.0, 12.0);
    let level = round(sample(input0, (floor(uv * cells) + 0.5) / cells).r * 255.0);
    let place = clamp(level + params.shade, 0.0, 15.0);
    return textureLoad(input1, vec2<i32>(i32(place), 0), 0);
}
