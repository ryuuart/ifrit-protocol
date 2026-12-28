// A rose of the winds let into stone and worn by feet: how much of the brass is still there. Its drawing is input0.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let units = uv * frame.resolution / frame.pixel_ratio;
    let there = sample(input0, units / (frame.resolution / frame.pixel_ratio)).r;
    // A path goes over it from corner to corner, and feet find the same places.
    let path = abs(uv.y - 0.86 + 0.62 * uv.x) * 1.9;
    let feet = 0.60 * noise(units / 26.0) + 0.28 * noise(units / 9.0 + 7.0) + 0.12 * noise(units / 2.6);
    let left = clamp(0.30 + 0.75 * path + 0.75 * (feet - 0.5), 0.0, 1.0);
    return vec4(vec3(there * left), 1.0);
}
