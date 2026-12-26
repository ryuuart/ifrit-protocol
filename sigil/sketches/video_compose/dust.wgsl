// Dust in a beam of light against black: each mote is a disc as wide as it is out of focus, and gives the same light
// whatever its width, so the near and the far ones are pale and those in focus are sparks.

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let turn = frame.time / params.length;
    let p = vec2<f32>((uv.x - 0.5) * params.aspect, uv.y - 0.5);
    let pixel = 1.0 / frame.resolution.y;
    var light = vec3<f32>(0.0);
    for (var index = 0; index < 280; index++) {
        let seed = vec2<f32>(f32(index), 3.0);
        let deep = 0.62 + 2.3 * chance(seed);
        // It drifts by whole rooms in the film's length and sways by whole turns, so that the end is the beginning.
        let drift = vec2<f32>(f32(1 + index % 2), -1.0) * turn;
        let sway = 6.2832 * (turn * f32(1 + index % 3) + chance(seed + 17.0));
        let room = vec2<f32>(params.aspect * 0.5 + 0.2, 0.7) * 2.0 * max(1.0, deep * 0.72);
        let at = (fract(vec2<f32>(chance(seed + 5.0), chance(seed + 9.0)) + drift) - 0.5) * room
               + 0.05 * vec2<f32>(sin(sway), cos(sway * 1.0 + 1.3));
        let place = at / deep;
        let blur = 0.0022 / deep + 0.042 * abs(1.0 / deep - 0.80);
        let away = length(p - place);
        if away > blur + 2.0 * pixel { continue; }
        // A lens lays a little more of the light at the rim of the disc.
        let disc = smoothstep(blur + pixel, blur - pixel, away) * (0.72 + 0.28 * smoothstep(0.55, 1.0, away / blur));
        // A flake flashes as it turns its flat side to the lamp.
        let flash = pow(0.5 + 0.5 * sin(2.0 * sway + 9.0 * chance(seed + 23.0)), 5.0);
        // The beam comes from the upper left.
        let beam = 0.25 + 0.95 * exp(-pow((place.y - 0.35 * place.x + 0.02) / 0.30, 2.0));
        let spread = min(1.0, 0.000034 / (blur * blur));
        light += mix(params.warm.rgb, params.pale.rgb, chance(seed + 31.0)) * disc * spread * (0.45 + 2.2 * flash) * beam * 2.0;
    }
    let haze = exp(-pow((p.y - 0.35 * p.x + 0.02) / 0.24, 2.0)) * (0.5 + 0.5 * noise(uv * vec2<f32>(5.0, 4.0) + 3.0));
    light += params.warm.rgb * haze * 0.055;
    return vec4<f32>(light, 1.0);
}
