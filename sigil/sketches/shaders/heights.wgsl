// How high the sun stands at an hour of a month, in sixteen steps: 0 is under the horizon, and each more is `level` degrees.
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let hour = floor(uv.x * 24.0) + 0.5; let month = floor(uv.y * 12.0) + 0.5;
    let season = 0.409 * sin((month / 12.0 - 0.219) * 6.2832);
    let turned = (hour - 12.0) * 0.2618;
    let up = asin(sin(params.latitude) * sin(season) + cos(params.latitude) * cos(season) * cos(turned)) * 57.296;
    let level = clamp(ceil(up / params.level), 0.0, 15.0);
    return vec4(level / 255.0, 0.0, 0.0, 1.0);
}
